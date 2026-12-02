package com.ruoyi.web.controller.connection;

import java.util.*;
import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.UpdateWrapper;
import com.ruoyi.common.annotation.Anonymous;
import com.ruoyi.system.service.AnaDataSetService;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.*;
import com.ruoyi.system.mapper.AnaAnnotationMapper;
import com.ruoyi.system.mapper.AnaPatientMapper;
import com.ruoyi.system.mapper.AnaSectionMapper;
import com.ruoyi.system.service.IAnaAnnotationService;
import com.ruoyi.system.service.IAnaSectionService;
import com.ruoyi.web.controller.tool.PermissionCheck;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import org.apache.ibatis.session.ExecutorType;
import org.apache.ibatis.session.SqlSession;
import org.apache.ibatis.session.SqlSessionFactory;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import com.ruoyi.common.annotation.Log;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.enums.BusinessType;
import com.ruoyi.system.service.IAnaPatientService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;


@RestController
@Api("患者信息管理")
@RequestMapping("/patient/patient")
public class AnaPatientController extends BaseController {
    @Autowired
    private IAnaPatientService anaPatientService;

    @Autowired
    private IAnaSectionService anaSectionService;

    @Resource
    private IAnaAnnotationService anaAnnotationService;
    @Autowired
    private SqlSessionFactory sqlSessionFactory;

    @Autowired
    private TokenService tokenService;

    @Autowired
    private AnaDataSetService workflowDataSets;

    private List<AnaPatient> findWorkflowCases(AnaPatient input) {
        return anaPatientService.list(new QueryWrapper<AnaPatient>()
                .eq("data_set", input.getDataSet()).eq("case_index", input.getCaseIndex())
                .eq("del_flag", "0").last("LIMIT 2"));
    }

    @PreAuthorize("@ss.hasPermi('patient:patient:add') and @ss.hasPermi('anaDataSet')")
    @PostMapping("/workflowCase")
    public AjaxResult ensureWorkflowCase(@RequestBody AnaPatient input, HttpServletRequest request) {
        if (input.getDataSet() == null || input.getCaseIndex() == null ||
                !input.getCaseIndex().matches("[A-Za-z0-9_-]{1,64}")) {
            return error("无效的案例编号");
        }
        LoginUser user = tokenService.getLoginUser(request);
        AnaDataSet dataset = workflowDataSets.getById(input.getDataSet());
        if (dataset == null || !Objects.equals(dataset.getUserId(), user.getUserId())) {
            return new AjaxResult(403, "无权向该数据集导入");
        }
        List<AnaPatient> matches = findWorkflowCases(input);
        if (matches.size() > 1) return error("案例编号在当前数据集中不唯一");
        if (matches.size() == 1) return success((Object) String.valueOf(matches.get(0).getId()));
        AnaPatient row = new AnaPatient();
        row.setDataSet(input.getDataSet());
        row.setCaseIndex(input.getCaseIndex());
        row.setPatientName(input.getCaseIndex());
        row.setPathologyNumber(input.getCaseIndex());
        row.setUserId(user.getUserId());
        return anaPatientService.save(row) ? success((Object) String.valueOf(row.getId())) : error("无法登记案例");
    }

    @PermissionCheck
    @PutMapping("/api/workflowAnnotationState")
    public AjaxResult updateWorkflowAnnotationState(@RequestBody AnaPatient input) {
        if (input.getDataSet() == null || input.getCaseIndex() == null || input.getCaseIndex().isEmpty()) {
            return error("缺少数据集或案例编号");
        }
        List<AnaPatient> matches = findWorkflowCases(input);
        if (matches.isEmpty()) return new AjaxResult(404, "案例不存在");
        if (matches.size() > 1) return new AjaxResult(409, "案例编号在当前数据集中不唯一");
        AnaPatient row = matches.get(0);
        boolean ok = "1".equals(row.getAnnotationState()) || anaPatientService.update(new UpdateWrapper<AnaPatient>()
                .eq("id", row.getId()).set("annotation_state", "1"));
        return ok ? success((Object) String.valueOf(row.getId())) : error("无法写入标注状态");
    }

    /**
     * 查询患者信息列表
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @GetMapping("/list")
    @ApiOperation("获取患者信息列表")
    public TableDataInfo list(AnaPatient anaPatient) {
        startPage();
        List<AnaPatient> list = anaPatientService.selectAnaPatientList(anaPatient);
        return getDataTable(list);
    }

    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @GetMapping("/listUnMarked")
    @ApiOperation("获取患者信息列表")
    public TableDataInfo listByTime(AnaPatient anaPatient) {
        startPage();
        List<AnaPatient> list = anaPatientService.selectAnaPatientListUnMarked(anaPatient);
        return getDataTable(list);
    }


    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @PostMapping("/listSelected")
    @ApiOperation("获取患者信息列表")
    public TableDataInfo listSelected(@RequestBody AnaPatientQueryList anaPatientQueryList) {
        startPage();
        List<AnaPatient> list = anaPatientService.selectAnaPatientsList(anaPatientQueryList);
        return getDataTable(list);
    }

    @PostMapping("/api/listSelected")
    @ApiOperation("获取患者信息列表")
    @PermissionCheck
    public TableDataInfo listSelectedApi(@RequestBody AnaPatientQueryList anaPatientQueryList) {
        startPage();
        List<AnaPatient> list = anaPatientService.selectAnaPatientsList(anaPatientQueryList);
        for (AnaPatient anaPatient : list) {
            List<AnaSection> anaSections = anaSectionService.getList(anaPatient.getId());
            anaPatient.setSections(anaSections);
        }
        return getDataTable(list);
    }

    /**
     * Flask/Slicer 同步本地 mask 后更新标注状态；与 listSelectedApi 相同走 apiKey（@PermissionCheck），
     * 避免使用需登录的 PUT /patient/patient。
     */
    @PermissionCheck
    @PutMapping("/api/annotationState")
    @ApiOperation("apiKey 更新患者标注状态")
    public AjaxResult updateAnnotationStateApi(@RequestBody AnaPatient patch) {
        if (patch.getId() == null) {
            return error("缺少患者 id");
        }
        AnaPatient db = anaPatientService.selectAnaPatientById(patch.getId());
        if (db == null) {
            return error("患者不存在");
        }
        if (patch.getAnnotationState() != null) {
            db.setAnnotationState(patch.getAnnotationState());
        } else {
            db.setAnnotationState("1");
        }
        return toAjax(anaPatientService.updateAnaPatient(db));
    }

    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @PostMapping("/listSelectedContrary")
    @ApiOperation("获取患者信息列表")
    public TableDataInfo listSelectedContrary(@RequestBody AnaPatientQueryList anaPatientQueryList) {
        startPage();
        List<AnaPatient> list = anaPatientService.selectAnaPatientsListContrary(anaPatientQueryList);

        return getDataTable(list);
    }

    /**
     * 获取患者信息统计数据
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @GetMapping("/getStatistics")
    @ApiOperation("获取患者信息统计数据")
    public AjaxResult getStatistics() {
        Map<String, Map<String, Long>> map = anaPatientService.getStatistics();
        Map<String, Long> state_0 = map.get("0"); // 未标注
        Map<String, Long> state_1 = map.get("1"); // 已保存
        Map<String, Long> state_2 = map.get("2"); // 已标注
        Map<String, Long> state_3 = map.get("3"); // 已审核
        int count_0 = state_0 == null ? 0 : state_0.getOrDefault("count", 0L).intValue();
        int count_1 = state_1 == null ? 0 : state_1.getOrDefault("count", 0L).intValue();
        int count_2 = state_2 == null ? 0 : state_2.getOrDefault("count", 0L).intValue();
        int count_3 = state_3 == null ? 0 : state_3.getOrDefault("count", 0L).intValue();
        count_0 += count_2;
        Map<Integer, Integer> res = new HashMap<>();
        res.put(0, count_0);
        res.put(1, count_1);
        res.put(3, count_3);
        return success(res);
    }


    /**
     * 获取患者信息统计数据
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:list')")
    @GetMapping("/getCheckItemStatistics")
    @ApiOperation("获取患者信息统计数据")
    public AjaxResult getCheckItemStatistics() {
        CheckItemStatistics[] array = anaPatientService.getCheckItemStatistics();

        return success(array);
    }

    /**
     * 导出患者信息列表
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:export')")
    @Log(title = "患者信息", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaPatient anaPatient) {
        List<AnaPatient> list = anaPatientService.selectAnaPatientList(anaPatient);
        ExcelUtil<AnaPatient> util = new ExcelUtil<AnaPatient>(AnaPatient.class);
        util.exportExcel(response, list, "患者信息数据");
    }

    /**
     * 获取患者信息详细信息
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:query')")
    @GetMapping(value = "/{id}")
    public AjaxResult getInfo(@PathVariable("id") Long id) {
        return success(anaPatientService.selectAnaPatientById(id));
    }

    /**
     * 新增患者信息
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:add')")
    @Log(title = "患者信息", businessType = BusinessType.INSERT)
    @PostMapping()
    public AjaxResult add(@RequestBody AnaPatient anaPatient, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        Long userId = loginUser.getUserId();
        anaPatient.setUserId(userId);
        if (anaPatientService.save(anaPatient)) {
            return success(anaPatient);
        }
        else {
            return error("添加失败");
        }
    }

    @PermissionCheck
    @PostMapping("batch")
    public AjaxResult addBatch(@RequestBody List<AnaPatient> anaPatientList, HttpServletRequest request) {
        try {
            SqlSession sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            sqlSessionFactory.getConfiguration().setUseGeneratedKeys(true);

            AnaPatientMapper anaPatientMapper = sqlSession.getMapper(AnaPatientMapper.class);
            anaPatientList.forEach(anaPatientMapper::insertAnaPatient);
            sqlSession.commit();
            sqlSession.clearCache();
            List<AnaSection> sections = new ArrayList<>();
            List<AnaAnnotation> anaAnnotations = new ArrayList<>();
            for (AnaPatient anaPatient : anaPatientList) {
                List<AnaSection> anaSections = anaPatient.getSections();
                sections.addAll(anaSections);
                for (AnaSection anaSection : anaSections) {
                    anaSection.setPatientId(anaPatient.getId());
                }
            }
            sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            sqlSessionFactory.getConfiguration().setUseGeneratedKeys(true);
            AnaSectionMapper anaSectionMapper = sqlSession.getMapper(AnaSectionMapper.class);
            sections.forEach(anaSectionMapper::insertAnaSection);
            sqlSession.commit();
            sqlSession.clearCache();
            for (AnaSection anaSection : sections) {
                anaSection.setPatientId(anaSection.getPatientId());
                anaSection.getAnaAnnotations().forEach(e -> e.setSectionId(anaSection.getId()));
                anaAnnotations.addAll(anaSection.getAnaAnnotations());
            }
            sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            AnaAnnotationMapper anaAnnotationMapper = sqlSession.getMapper(AnaAnnotationMapper.class);
            anaAnnotations.forEach(anaAnnotationMapper::insertAnaAnnotation);
            sqlSession.commit();
            sqlSession.clearCache();
            return success();
        }
        catch (Exception e) {
            return error("添加失败");
        }
    }

    @PermissionCheck
    @PostMapping("reIndexAddBatch")
    public AjaxResult reindexAddBatch(@RequestBody List<AnaPatient> anaPatientList, HttpServletRequest request) {
        try {
            for (AnaPatient row : anaPatientList) {
                if (row.getDataSet() == null || row.getCaseIndex() == null || row.getCaseIndex().isEmpty()) continue;
                if (!findWorkflowCases(row).isEmpty()) continue;
                AnaDataSet dataset = workflowDataSets.getById(row.getDataSet());
                if (dataset == null) return error("数据集不存在");
                AnaPatient record = new AnaPatient();
                record.setDataSet(row.getDataSet());
                record.setCaseIndex(row.getCaseIndex());
                record.setPatientName(row.getCaseIndex());
                record.setPathologyNumber(row.getCaseIndex());
                record.setUserId(dataset.getUserId());
                if (!anaPatientService.save(record)) return error("无法登记索引案例");
            }
            return success();
        }
        catch (Exception e) {
            return error("添加失败");
        }
    }



    @PreAuthorize("@ss.hasPermi('patient:patient:add')")
    @PostMapping("saveOrUpdateBatch")
    public AjaxResult saveOrUpdateBatch(@RequestBody List<AnaPatient> anaPatientList, HttpServletRequest request) {
        try {
            LoginUser loginUser = tokenService.getLoginUser(request);
            anaPatientList.forEach(anaPatient -> anaPatient.setUserId(loginUser.getUserId()));
            if (!anaPatientService.saveOrUpdateBatchByDataSetAndIndex(anaPatientList)) {
                return error("添加或更新案例信息失败");
            }
            List<AnaAnnotation> anaAnnotations = new ArrayList<>();
            List<AnaSection> sections = new ArrayList<>();
            for (AnaPatient anaPatient : anaPatientList) {
                List<AnaSection> anaSections = anaPatient.getSections();
                if(anaSections!=null){
                    sections.addAll(anaSections);
                    for (AnaSection anaSection : anaSections) {
                        anaSection.setPatientId(anaPatient.getId());
                    }
                }

            }
            anaSectionService.saveOrUpdateBatch(sections);

            for (AnaSection anaSection : sections) {
                anaSection.setPatientId(anaSection.getPatientId());
                if(anaSection.getAnaAnnotations()!=null){
                    anaSection.getAnaAnnotations().forEach(e -> e.setSectionId(anaSection.getId()));
                    anaAnnotations.addAll(anaSection.getAnaAnnotations());
                }
            }
            anaAnnotationService.saveOrUpdateBatch(anaAnnotations);

            return success();
        }
        catch (Exception e) {
            e.printStackTrace();
            return error("添加失败"+e.getMessage());
        }
    }

    /**
     * 修改患者信息
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:edit')")
    @Log(title = "患者信息", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaPatient anaPatient) {
        return toAjax(anaPatientService.updateAnaPatient(anaPatient));
    }

    /**
     * 删除患者信息
     */
    @PreAuthorize("@ss.hasPermi('patient:patient:remove')")
    @Log(title = "患者信息", businessType = BusinessType.DELETE)
    @DeleteMapping("/{ids}")
    public AjaxResult remove(@PathVariable Long[] ids) {
        return toAjax(anaPatientService.deleteAnaPatientByIds(ids));
    }

    //    @PreAuthorize("@ss.hasPermi('patient:patient:Math.ceil(remove')")
    @Anonymous
    @ApiOperation("清除医患关系和标记等数据")
    @PostMapping("/clear/doctor")
    public AjaxResult clearDoctor(@RequestBody AnaPatient anaPatient) {
        return toAjax(anaPatientService.clearDoctor(anaPatient.getId()));
    }
}
