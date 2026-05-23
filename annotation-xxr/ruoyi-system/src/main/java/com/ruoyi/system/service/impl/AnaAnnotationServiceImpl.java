package com.ruoyi.system.service.impl;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import com.baomidou.mybatisplus.extension.service.impl.ServiceImpl;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.entity.SysUser;
import com.ruoyi.common.utils.DateUtils;
import com.ruoyi.common.utils.SecurityUtils;
import com.ruoyi.system.domain.AnaForm;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.AnaPoint;
import com.ruoyi.system.domain.dto.AnaAnnotationDto;
import com.ruoyi.system.domain.dto.AnaAnnotationParam;
import com.ruoyi.system.domain.dto.AnaFormDto;
import com.ruoyi.system.domain.dto.AnaParam;
import com.ruoyi.system.mapper.AnaFormMapper;
import com.ruoyi.system.mapper.AnaPatientMapper;
import com.ruoyi.system.mapper.AnaPointMapper;
import org.springframework.beans.BeanUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.mapper.AnaAnnotationMapper;
import com.ruoyi.system.domain.AnaAnnotation;
import com.ruoyi.system.service.IAnaAnnotationService;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.CollectionUtils;


@Service
public class AnaAnnotationServiceImpl extends ServiceImpl<AnaAnnotationMapper,AnaAnnotation> implements IAnaAnnotationService {
    @Autowired
    private AnaAnnotationMapper anaAnnotationMapper;
    @Autowired
    private AnaPointMapper anaPointMapper;
    @Autowired
    private AnaFormMapper anaFormMapper;
    @Autowired
    private AnaPatientMapper anaPatientMapper;

    /**
     * 查询标记
     *
     * @param id 标记主键
     * @return 标记
     */
    @Override
    public AnaAnnotation selectAnaAnnotationById(Long id) {
        return anaAnnotationMapper.selectAnaAnnotationById(id);
    }

    /**
     * 查询标记列表
     *
     * @param anaAnnotation 标记
     * @return 标记
     */
    @Override
    public List<AnaAnnotation> selectAnaAnnotationList(AnaAnnotation anaAnnotation) {
        return anaAnnotationMapper.selectAnaAnnotationList(anaAnnotation);
    }

    /**
     * 新增标记
     *
     * @param anaAnnotation 标记
     * @return 结果
     */
    @Override
    public int insertAnaAnnotation(AnaAnnotation anaAnnotation) {
        anaAnnotation.setCreateTime(DateUtils.getNowDate());
        return anaAnnotationMapper.insertAnaAnnotation(anaAnnotation);
    }

    /**
     * 修改标记
     *
     * @param anaAnnotation 标记
     * @return 结果
     */
    @Override
    public int updateAnaAnnotation(AnaAnnotation anaAnnotation) {
        anaAnnotation.setUpdateTime(DateUtils.getNowDate());
        return anaAnnotationMapper.updateAnaAnnotation(anaAnnotation);
    }

    /**
     * 批量删除标记
     *
     * @param ids 需要删除的标记主键
     * @return 结果
     */
    @Override
    public int deleteAnaAnnotationByIds(List<Long> ids) {
        return anaAnnotationMapper.deleteAnaAnnotationByIds(ids);
    }

    /**
     * 删除标记信息
     *
     * @param id 标记主键
     * @return 结果
     */
    @Override
    public int deleteAnaAnnotationById(Long id) {
        return anaAnnotationMapper.deleteAnaAnnotationById(id);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public AjaxResult saveList(AnaParam param) {
        SysUser user = SecurityUtils.getLoginUser().getUser();


        // 删除标记;
        if (!CollectionUtils.isEmpty(param.getDelAnaAnnotationIds())) {
            anaAnnotationMapper.deleteAnaAnnotationByIds(param.getDelAnaAnnotationIds());
        }

        // 封装数据后, 统一批量保存
        ArrayList<AnaAnnotation> annotationList = new ArrayList<>();
        ArrayList<AnaPoint> pointList = new ArrayList<>();
        ArrayList<AnaForm> formList = new ArrayList<>();
        // 保存标记
        if (!CollectionUtils.isEmpty(param.getList())) {
            param.getList().forEach(l -> {
                if (!CollectionUtils.isEmpty(l.getAnnotationDtoList())) {
                    l.getAnnotationDtoList().forEach(annotation -> {
                        // 标记
                        AnaAnnotation anaAnnotation = new AnaAnnotation();
                        BeanUtils.copyProperties(annotation, anaAnnotation);
                        anaAnnotation.setSectionId(l.getSectionId());
                        // 标记code,
                        String code = UUID.randomUUID().toString().replace("-", "");
                        anaAnnotation.setCode(code);
                        annotationList.add(anaAnnotation);
                        // 点
                        if (!CollectionUtils.isEmpty(annotation.getAnaPointDtos())) {
                            annotation.getAnaPointDtos().forEach(point -> {
                                AnaPoint anaPoint = new AnaPoint();
                                BeanUtils.copyProperties(point, anaPoint);
                                // 标记code
                                anaPoint.setAnnotationCode(code);
                                pointList.add(anaPoint);
                            });
                        }
                    });
                }
                // 诊断单
                AnaFormDto anaFormDto = l.getAnaFormDto();
                AnaForm anaForm = new AnaForm();
                BeanUtils.copyProperties(anaFormDto, anaForm);
                anaForm.setSectionId(l.getSectionId());
                // 诊断单创建人 即关联的医生;
//                anaForm.setCreateBy(String.valueOf(user.getUserId()));
                formList.add(anaForm);
            });
        }

        // 保存 标记list 点list 诊断单list
        if(!CollectionUtils.isEmpty(annotationList)){
            anaAnnotationMapper.saveList(annotationList);
        }
        if(!CollectionUtils.isEmpty(pointList)){
            anaPointMapper.saveList(pointList);
        }
        if(!CollectionUtils.isEmpty(formList)){
            anaFormMapper.saveList(formList);
        }

        // 保存患者标注状态
        AnaPatient anaPatient = anaPatientMapper.selectAnaPatientById(param.getPatientId());
        anaPatient.setAnnotationState(param.getAnnotationState());
        // 保存医患关联关系
        if(anaPatient.getUserId()==null){
            // 未关联医生
            anaPatient.setUserId(user.getUserId());
        }
        anaPatientMapper.updateAnaPatient(anaPatient);

        return AjaxResult.success();
    }
}
