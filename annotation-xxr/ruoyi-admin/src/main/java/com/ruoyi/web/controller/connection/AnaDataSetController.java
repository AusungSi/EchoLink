package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.common.core.page.TableDataInfo;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.AnaDataSet;
import com.ruoyi.system.domain.AnaFormConfig;
import com.ruoyi.system.service.AnaDataSetService;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import javax.websocket.server.PathParam;

import java.util.List;

import static com.ruoyi.common.core.domain.AjaxResult.error;
import static com.ruoyi.common.core.domain.AjaxResult.success;

/**
 * (ana_data_set)表控制层
 *
 * @author xxxxx
 */
@RestController
@RequestMapping("/anaDataSet")
public class AnaDataSetController extends BaseController {
    /**
     * 服务对象
     */
    @Resource
    private AnaDataSetService anaDataSetService;
    @Resource
    private TokenService tokenService;
    @GetMapping("/userid")
    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    public List<AnaDataSet> getDatasetByUser(HttpServletRequest request){
        LoginUser loginUser = tokenService.getLoginUser(request);
        Long userId = loginUser.getUserId();
        return anaDataSetService.getDatasetByUser(userId);
    }

    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    @GetMapping("/query")
    public TableDataInfo getAnaDataSets( AnaDataSet anaDataSet, HttpServletRequest request) {
        startPage();
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaDataSet.setUserId(loginUser.getUserId());
        return getDataTable(anaDataSetService.query(anaDataSet));
    }

    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    @GetMapping("/list")
    public AjaxResult listAnaDataSets( AnaDataSet anaDataSet, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaDataSet.setUserId(loginUser.getUserId());
        return success(anaDataSetService.query(anaDataSet));
    }

    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    @PostMapping()
    public AjaxResult addAnaDataSet(@RequestBody AnaDataSet anaDataSet, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaDataSet.setUserId(loginUser.getUserId());
        
        // 验证必需字段
        if (anaDataSet.getTaskConfigId() == null) {
            return error("任务模板不能为空");
        }
        if (anaDataSet.getSaveType() == null || anaDataSet.getSaveType().trim().isEmpty()) {
            anaDataSet.setSaveType("本地存储");
        }
        if (anaDataSet.getShare() == null) {
            anaDataSet.setShare(false);
        }
        
        if(anaDataSetService.saveOrUpdate(anaDataSet)){
            return success(anaDataSetService.getById(anaDataSet.getId()));
        }else{
            return error();
        }
    }


    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    @PutMapping("/update")
    public AjaxResult updateAnaDataSet(@RequestBody AnaDataSet anaDataSet, HttpServletRequest request) {
        LoginUser loginUser = tokenService.getLoginUser(request);
        anaDataSet.setUserId(loginUser.getUserId());
        return success(anaDataSetService.updateById(anaDataSet));
    }

    @PreAuthorize("@ss.hasPermi('anaDataSet')")
    @DeleteMapping
    public AjaxResult deleteAnaDataSet(@PathParam("id") Long id, HttpServletRequest request) {
        return success(anaDataSetService.removeById(id));
    }

}
