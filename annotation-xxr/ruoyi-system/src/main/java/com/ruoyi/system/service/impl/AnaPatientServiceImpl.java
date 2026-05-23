package com.ruoyi.system.service.impl;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.core.enums.SqlMethod;
import com.baomidou.mybatisplus.core.toolkit.Constants;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.baomidou.mybatisplus.extension.toolkit.SqlHelper;
import com.github.jeffreyning.mybatisplus.service.MppServiceImpl;
import com.ruoyi.common.utils.DateUtils;
import com.ruoyi.system.domain.*;
import com.ruoyi.system.mapper.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.service.IAnaPatientService;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.CollectionUtils;

@Service
public class AnaPatientServiceImpl extends MppServiceImpl<AnaPatientMapper, AnaPatient> implements IAnaPatientService {
    @Autowired
    private AnaPatientMapper anaPatientMapper;
    @Autowired
    private AnaSectionMapper anaSectionMapper;
    @Autowired
    private AnaAnnotationMapper anaAnnotationMapper;
    @Autowired
    private AnaFormMapper anaFormMapper;

    /**
     * 查询患者信息
     *
     * @param id 患者信息主键
     * @return 患者信息
     */
    @Override
    public AnaPatient selectAnaPatientById(Long id) {
        return anaPatientMapper.selectAnaPatientById(id);
    }

    /**
     * 查询患者统计数据
     *
     * @return 患者信息
     */
    @Override
    public CheckItemStatistics[] getCheckItemStatistics() {
        return anaPatientMapper.getCheckItemStatistics();
    }

    /**
     * 查询患者统计数据
     *
     * @return 患者信息
     */
    @Override
    public Map getStatistics() {
        return anaPatientMapper.getStatistics();
    }

//    SELECT check_item, COUNT(*) FROM ana_patient GROUP BY check_item;


    /**
     * 查询患者信息列表
     *
     * @param anaPatient 患者信息
     * @return 患者信息
     */
    @Override
    public List<AnaPatient> selectAnaPatientList(AnaPatient anaPatient) {
        return anaPatientMapper.selectAnaPatientList(anaPatient);
    }

    @Override
    public List<AnaPatient> selectAnaPatientsList(AnaPatientQueryList anaPatientQueryList) {
        return anaPatientMapper.selectAnaPatientsList(anaPatientQueryList);
    }

    @Override
    public List<AnaPatient> selectAnaPatientsListContrary(AnaPatientQueryList anaPatientQueryList) {
        return anaPatientMapper.selectAnaPatientsListContrary(anaPatientQueryList);

    }

    /**
     * 新增患者信息
     *
     * @param anaPatient 患者信息
     * @return 结果
     */
    @Override
    public int insertAnaPatient(AnaPatient anaPatient) {
        anaPatient.setCreateTime(DateUtils.getNowDate());
        return anaPatientMapper.insertAnaPatient(anaPatient);
    }

    /**
     * 修改患者信息
     *
     * @param anaPatient 患者信息
     * @return 结果
     */
    @Override
    public int updateAnaPatient(AnaPatient anaPatient) {
        anaPatient.setUpdateTime(DateUtils.getNowDate());
        return anaPatientMapper.updateAnaPatient(anaPatient);
    }

    /**
     * 批量删除患者信息
     *
     * @param ids 需要删除的患者信息主键
     * @return 结果
     */
    @Override
    public int deleteAnaPatientByIds(Long[] ids) {
        return anaPatientMapper.deleteAnaPatientByIds(ids);
    }

    /**
     * 删除患者信息信息
     *
     * @param id 患者信息主键
     * @return 结果
     */
    @Override
    public int deleteAnaPatientById(Long id) {
        return anaPatientMapper.deleteAnaPatientById(id);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public int clearDoctor(Long patientId) {
        AnaPatient anaPatient = anaPatientMapper.selectAnaPatientById(patientId);
        // 清除患者表中的 user_id
        anaPatient.setUserId(null);
        // 初始化患者标注状态
        anaPatient.setAnnotationState("0");
        int i = anaPatientMapper.updateAnaPatient(anaPatient);

        // 查询切片
        AnaSection anaSectionParam = new AnaSection();
        anaSectionParam.setPatientId(patientId);
        List<AnaSection> anaSections = anaSectionMapper.selectAnaSectionList(anaSectionParam);
        if (!CollectionUtils.isEmpty(anaSections)) {
            anaSections.forEach(l -> {
                // TODO 删除与该切片相关联的标记/点/诊断单
                // 删除标记和点
                AnaAnnotation anaAnnotationParam = new AnaAnnotation();
                anaAnnotationParam.setSectionId(l.getId());
                anaAnnotationParam.setDelFlag("0");
                List<AnaAnnotation> anaAnnotationList = anaAnnotationMapper.selectAnaAnnotationList(anaAnnotationParam);
                if (!CollectionUtils.isEmpty(anaAnnotationList)) {
                    List<Long> annotationIds = anaAnnotationList.stream().map(AnaAnnotation::getId).collect(Collectors.toList());
                    anaAnnotationMapper.deleteAnaAnnotationByIds(annotationIds);
                }
                // 删除诊断单
                AnaForm anaFormParam = new AnaForm();
                anaFormParam.setSectionId(l.getId());
                anaFormParam.setDelFlag("0");
                List<AnaForm> anaFormList = anaFormMapper.selectAnaFormList(anaFormParam);
                if (!CollectionUtils.isEmpty(anaFormList)) {
                    List<Long> formIds = anaFormList.stream().map(AnaForm::getId).collect(Collectors.toList());
                    anaFormMapper.deleteAnaFormByList(formIds);
                }
            });
        }
        return i;
    }

    @Override
    public boolean insertAnaPatientBatch(List<AnaPatient> anaPatientList) {
        return anaPatientMapper.insertAnaPatientBatch(anaPatientList);
    }

    @Override
    public boolean saveOrUpdateBatchByDataSetAndIndex(List<AnaPatient> list) {
        return SqlHelper.saveOrUpdateBatch(entityClass, this.mapperClass, super.log, list, DEFAULT_BATCH_SIZE, (sqlSession, entity) -> {//这里主要是查询唯一约束对应的记录是否存在
            LambdaQueryWrapper<AnaPatient> queryWrapper = Wrappers.<AnaPatient>lambdaQuery().eq(AnaPatient::getDataSet, entity.getDataSet()).eq(AnaPatient::getPathologyNumber, entity.getPathologyNumber());
            Map<String, Object> map = CollectionUtils.newHashMap(1);
            map.put(Constants.WRAPPER, queryWrapper);
            return CollectionUtils.isEmpty(sqlSession.selectList(getSqlStatement(SqlMethod.SELECT_LIST), map));
        }, (sqlSession, entity) -> {
            LambdaUpdateWrapper<AnaPatient> lambdaUpdateWrapper = new LambdaUpdateWrapper<>();
            lambdaUpdateWrapper.eq(AnaPatient::getDataSet, entity.getDataSet()).eq(AnaPatient::getPathologyNumber, entity.getPathologyNumber());
            Map<String, Object> param = CollectionUtils.newHashMap(2);
            param.put(Constants.ENTITY, entity);
            param.put(Constants.WRAPPER, lambdaUpdateWrapper);
            sqlSession.update(getSqlStatement(SqlMethod.UPDATE), param);
        });

    }

    @Override
    public List<AnaPatient> selectAnaPatientListUnMarked(AnaPatient anaPatient) {
        return anaPatientMapper.selectAnaPatientListUnMarked(anaPatient);
    }


}
